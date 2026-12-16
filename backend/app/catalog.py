from dataclasses import dataclass


@dataclass(frozen=True)
class Category:
    label: str
    token: str
    group: str
    weight: int
    risk: str


CATEGORIES = {
    "PERSON": Category("Person", "PERSON", "Identity", 10, "A name can connect the prompt to a specific person."),
    "EMAIL_ADDRESS": Category("Email address", "EMAIL", "Contact", 13, "An email address identifies a contact and can enable targeted phishing."),
    "PHONE_NUMBER": Category("Phone number", "PHONE", "Contact", 14, "A phone number enables direct contact and account-recovery attempts."),
    "IN_MOBILE": Category("Indian mobile", "MOBILE", "Contact", 15, "A mobile number can link payment, messaging and account activity."),
    "LOCATION": Category("Location", "LOCATION", "Contact", 7, "A place can reveal where someone lives, works or travels."),
    "ADDRESS": Category("Street address", "ADDRESS", "Contact", 18, "A street address can reveal a person's physical whereabouts."),
    "DATE_TIME": Category("Date or time", "DATE", "Identity", 4, "A date can help connect a record to a person or event."),
    "DATE_OF_BIRTH": Category("Date of birth", "DOB", "Identity", 18, "A birth date is commonly used to match or verify identity."),
    "CREDIT_CARD": Category("Payment card", "CARD", "Financial", 30, "A card number can be used in payment fraud attempts."),
    "IBAN_CODE": Category("IBAN", "IBAN", "Financial", 26, "A bank identifier can expose payment details."),
    "US_BANK_NUMBER": Category("US bank account", "US_BANK", "Financial", 26, "A bank account number exposes private financial details."),
    "US_SSN": Category("US Social Security number", "SSN", "Identity", 30, "A Social Security number can be misused for identity fraud."),
    "US_PASSPORT": Category("US passport", "US_PASSPORT", "Identity", 28, "A passport number links a person to an identity document."),
    "IN_AADHAAR": Category("Aadhaar", "AADHAAR", "Identity", 32, "An Aadhaar number can link an individual to government and financial records."),
    "IN_PAN": Category("PAN", "PAN", "Identity", 26, "A PAN can link a person or organization to tax and financial records."),
    "IN_PASSPORT": Category("Indian passport", "PASSPORT", "Identity", 28, "A passport number exposes a government-issued identity reference."),
    "IN_DRIVING_LICENSE": Category("Indian driving licence", "LICENCE", "Identity", 24, "A driving licence number is a government-issued identity reference."),
    "IN_UPI": Category("UPI ID", "UPI", "Financial", 21, "A UPI ID can link the prompt to a payment account or phone number."),
    "IN_IFSC": Category("IFSC", "IFSC", "Financial", 8, "An IFSC reveals a bank branch, especially alongside an account number."),
    "IN_BANK_ACCOUNT": Category("Indian bank account", "BANK", "Financial", 30, "An account number exposes private banking information."),
    "IN_GSTIN": Category("GSTIN", "GSTIN", "Financial", 18, "A GST registration embeds a PAN and identifies a business."),
    "INVOICE_REF": Category("Invoice reference", "INVOICE", "Business", 10, "An invoice reference can connect the text to private transaction records."),
    "EMPLOYEE_REF": Category("Employee reference", "EMPLOYEE", "Business", 16, "An employee identifier can link the text to internal personnel records."),
    "FINANCIAL_AMOUNT": Category("Financial amount", "AMOUNT", "Financial", 12, "A payment, salary or balance can reveal confidential financial information."),
    "CUSTOMER_REF": Category("Customer reference", "CUSTOMER", "Business", 12, "A customer identifier can link the prompt to private customer records."),
    "PATIENT_REF": Category("Patient reference", "PATIENT", "Health", 25, "A patient reference can associate a person with a medical record."),
    "IP_ADDRESS": Category("IP address", "IP", "Technical", 9, "An IP address can expose network or device information."),
    "OTHER": Category("Other sensitive text", "PRIVATE", "Other", 14, "The selected text may expose details you want to keep private."),
}

PROFILES = {
    "general": ("General", "A balanced starting point for everyday prompts.", {}),
    "personal": ("Personal", "Prioritize names, contact details and identity documents.", {"Identity": 1.25, "Contact": 1.35}),
    "financial": ("Financial", "Prioritize payment information, PAN and Aadhaar.", {"Financial": 1.3, "Identity": 1.2}),
    "healthcare": ("Healthcare", "Prioritize patient references and personal identifiers.", {"Health": 1.45, "Identity": 1.25, "Contact": 1.15}),
    "business": ("Business", "Prioritize customer references, invoices and business identifiers.", {"Business": 1.45, "Financial": 1.15}),
}


def profile_categories(profile: str) -> list[str]:
    enabled = set(CATEGORIES) - {"OTHER", "DATE_TIME"}
    if profile not in {"financial", "business"}:
        enabled.discard("FINANCIAL_AMOUNT")
    if profile == "personal":
        enabled -= {"INVOICE_REF", "PATIENT_REF"}
    elif profile == "financial":
        enabled -= {"PATIENT_REF"}
    elif profile == "healthcare":
        enabled -= {"INVOICE_REF", "CUSTOMER_REF"}
    elif profile == "business":
        enabled -= {"PATIENT_REF"}
    return [entity for entity in CATEGORIES if entity in enabled]
