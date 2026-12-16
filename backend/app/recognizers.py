"""Application recognizers registered through Presidio's public interfaces."""
import re
from datetime import date, datetime

from presidio_analyzer import Pattern, PatternRecognizer
from presidio_analyzer.predefined_recognizers import InAadhaarRecognizer, InPanRecognizer

PAN = r"[A-Z]{3}[ABCFGHJLPT][A-Z][0-9]{4}[A-Z]"
AADHAAR_LABEL = r"(?:aadha+r|uidai|uid|आधार)(?:[ \t]+(?:number|no\.?|संख्या))?"
ID_VALUE = r"(?=[A-Z0-9/-]{3,24}(?![A-Z0-9/-]))(?=[A-Z0-9/-]*[0-9])[A-Z0-9]+(?:[-/][A-Z0-9]+)*"


def labeled(label: str, value: str) -> str:
    return rf"(?<=\b(?:{label})(?:[ \t]+(?:is|was))?(?:[ \t:#=,|\-]{{1,12}}|\r?\n[ \t]{{0,6}}))(?:{value})(?![\w/-])"


def rule(entity: str, regex: str, score: float, recognizer=PatternRecognizer):
    return recognizer(
        supported_entity=entity,
        name=f"PrivacyShield {entity}",
        patterns=[Pattern(entity, regex, score)],
    )


class GstinRecognizer(PatternRecognizer):
    def validate_result(self, pattern_text: str) -> bool:
        alphabet = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        value = pattern_text.upper()
        total = 0
        for index, character in enumerate(reversed(value[:-1])):
            product = alphabet.index(character) * (2 if index % 2 == 0 else 1)
            quotient, remainder = divmod(product, 36)
            total += quotient + remainder
        return alphabet[-total % 36] == value[-1]


class BirthDateRecognizer(PatternRecognizer):
    def invalidate_result(self, pattern_text: str) -> bool:
        if any(char.isalpha() for char in pattern_text):
            for layout in ("%d %B %Y", "%d %b %Y", "%B %d, %Y", "%b %d, %Y"):
                try:
                    return datetime.strptime(" ".join(pattern_text.split()), layout).date() > date.today()
                except ValueError:
                    continue
            return True
        first, second, third = re.split(r"[-/.]", pattern_text)
        year, month, day = (first, second, third) if len(first) == 4 else (third, second, first)
        try:
            return date(int(year), int(month), int(day)) > date.today()
        except ValueError:
            return True


def build_rules() -> list[PatternRecognizer]:
    aadhaar = (
        r"(?<![\w+])[2-9][0-9]{3}(?:[ \t\u00a0\u202f\-]{1,3}[0-9]{4}){2}(?!\w)"
        + "|" + labeled(AADHAAR_LABEL, r"[2-9][0-9]{11}")
    )
    mobile = r"(?:[6-9][0-9]{4}[ \t\u00a0-]?[0-9]{5}|[6-9][0-9]{2}[ \t\u00a0-][0-9]{3}[ \t\u00a0-][0-9]{4})"
    mobile_label = r"(?:mobile|cell|phone|whatsapp)(?:[ \t]+(?:number|no\.?))?"
    gstin = rf"\b(?:0[1-9]|[12][0-9]|3[0-8]|97|99){PAN}[1-9A-Z]Z[A-Z0-9]\b"
    account_label = r"(?:bank[ \t]+account|(?:savings|current|beneficiary)[ \t]+account|a/c)(?:[ \t]+(?:number|no\.?))?|account[ \t]+(?:number|no\.?)"
    months = r"Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?"
    date_value = (r"[0-9]{4}[-/.][0-9]{1,2}[-/.][0-9]{1,2}|[0-9]{1,2}[-/.][0-9]{1,2}[-/.][0-9]{4}"
                  rf"|[0-9]{{1,2}}[ \t]+(?:{months})[ \t]+[0-9]{{4}}|(?:{months})[ \t]+[0-9]{{1,2}},[ \t]+[0-9]{{4}}")
    street = r"\b[0-9]{1,6}[ \t]+(?:[A-Z][\w.'’-]*[ \t]+){1,6}(?:street|st\.?|road|rd\.?|avenue|ave\.?|lane|ln\.?|drive|dr\.?|way|boulevard|blvd\.?)\b"
    vpa_local = r"[a-z0-9][a-z0-9._-]{1,79}"
    known_handle = r"(?:upi|ybl|ibl|axl|paytm|oksbi|okaxis|okhdfcbank|okicici|apl|waaxis|ptyes|sbi|icici|hdfcbank)"
    name_word = r"(?-i:\p{Lu}[\p{L}\p{M}'’\-]+|\p{Script=Devanagari}[\p{Script=Devanagari}\p{M}]*)"
    name = rf"{name_word}(?:[ \t]+{name_word}){{1,4}}(?=[ \t]*(?:[,;|\r\n]|[.]?(?:[ \t]*$)))"
    amount = r"(?:(?:₹|INR|USD|GBP|EUR|\$|€|£|Rs\.?)[ \t]*)[0-9]{1,9}(?:,[0-9]{2,3}){0,4}(?:\.[0-9]{2})?(?![0-9]|[.,][0-9])"
    return [
        InAadhaarRecognizer(name="PrivacyShield IN_AADHAAR", patterns=[Pattern("Aadhaar", aadhaar, 0.7)],
                            replacement_pairs=[("-", ""), (" ", ""), ("\t", ""), ("\u00a0", ""), ("\u202f", "")]),
        InPanRecognizer(name="PrivacyShield IN_PAN", patterns=[Pattern("PAN", rf"\b{PAN}\b", 0.7)]),
        rule("IN_GSTIN", gstin, 0.83, GstinRecognizer),
        rule("IN_MOBILE", rf"(?<![\w+])(?:\+91[ \t-]?|0091[ \t-]?){mobile}(?!\w)|{labeled(mobile_label, mobile)}", 0.95),
        rule("IN_UPI", rf"(?<![\w.@+-]){vpa_local}@{known_handle}(?![\w@-]|\.[a-z0-9])|"
             + labeled(r"(?:(?:upi|vpa)(?:[ \t]+(?:id|address|handle))?)", rf"{vpa_local}@[a-z][a-z0-9-]{{1,29}}(?!\.[a-z0-9])"), 0.9),
        rule("IN_IFSC", r"\b[A-Z]{4}0[A-Z0-9]{6}\b", 0.84),
        rule("IN_BANK_ACCOUNT", labeled(account_label, r"[0-9](?:[ \t-]?[0-9]){8,17}(?![ \t-]?[0-9])"), 0.92),
        rule("IN_PASSPORT", labeled(r"(?:indian[ \t]+)?passport(?:[ \t]+(?:number|no\.?))?", r"[A-Z][0-9]{2}[ \t]?[0-9]{5}"), 0.91),
        rule("IN_DRIVING_LICENSE", r"\b(?:AN|AP|AR|AS|BR|CG|CH|DD|DL|DN|GA|GJ|HP|HR|JH|JK|KA|KL|LA|LD|MH|ML|MN|MP|MZ|NL|OD|OR|PB|PY|RJ|SK|TN|TR|TS|TG|UK|UP|UT|WB)[ -]?[0-9]{2}[ -]?(?:19|20)[0-9]{2}[ -]?[0-9]{7}\b", 0.9),
        rule("INVOICE_REF", rf"\bINV[-/][0-9][A-Z0-9-]{{1,18}}(?<!-)\b|{labeled(r'invoice(?:[ \t]+(?:id|number|no\.?|reference|ref\.?))?', ID_VALUE)}", 0.82),
        rule("CUSTOMER_REF", labeled(r"(?:(?:customer|client)[ \t]+(?:id|reference|ref\.?|number|no\.?))", ID_VALUE), 0.88),
        rule("EMPLOYEE_REF", labeled(r"(?:employee|staff|personnel)[ \t]+(?:id|code|number|no\.?|reference)", ID_VALUE), 0.89),
        rule("PATIENT_REF", labeled(r"(?:patient[ \t]+(?:id|reference|ref\.?|number|no\.?)|mrn|medical record number)", ID_VALUE), 0.9),
        rule("DATE_OF_BIRTH", labeled(r"(?:date[ \t]+of[ \t]+birth|birth[ \t]+date|born[ \t]+on|d\.?o\.?b\.?|जन्म[ \t]+तिथि)", date_value), 0.91, BirthDateRecognizer),
        rule("FINANCIAL_AMOUNT", labeled(r"(?:amount(?:[ \t]+due)?|(?:account[ \t]+)?balance|salary|invoice[ \t]+total|payment(?:[ \t]+amount)?)", amount), 0.88),
        rule("PERSON", labeled(r"(?:(?:full|patient|applicant|employee|customer)[ \t]+name|नाम)", name), 0.88),
        rule("ADDRESS", street, 0.82),
    ]
