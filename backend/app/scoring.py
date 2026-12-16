from collections import Counter
from math import floor, sqrt

from .catalog import CATEGORIES, PROFILES
from .schemas import Review, Score


def exposure(reviews: list[Review], profile: str, *, remaining: bool = False) -> Score:
    included = [
        item for item in reviews
        if item.decision == "accepted" and (not remaining or item.transform == "keep")
    ]
    quantities = Counter(item.entity for item in included)
    weights = PROFILES[profile][2]
    contributions = {
        entity: CATEGORIES[entity].weight * weights.get(CATEGORIES[entity].group, 1) * sqrt(count)
        for entity, count in quantities.items()
    }
    has_identity = bool(quantities.keys() & {
        "PERSON", "IN_AADHAAR", "IN_PAN", "DATE_OF_BIRTH", "IN_PASSPORT", "US_SSN", "US_PASSPORT",
    })
    combinations = []
    if has_identity:
        if quantities.keys() & {"IN_BANK_ACCOUNT", "US_BANK_NUMBER", "CREDIT_CARD", "IBAN_CODE", "IN_UPI"}:
            combinations.append((10, "identity with payment details"))
        if quantities.keys() & {"EMAIL_ADDRESS", "PHONE_NUMBER", "IN_MOBILE", "ADDRESS"}:
            combinations.append((5, "identity with contact details"))
        if "PATIENT_REF" in quantities:
            combinations.append((8, "identity with a patient reference"))
    points = sum(contributions.values()) + sum(value for value, _ in combinations)
    score = min(100, floor(points + 0.5))
    high_count = sum(count for entity, count in quantities.items() if CATEGORIES[entity].weight >= 20)
    level = "Critical" if score >= 75 else "High" if score >= 45 else "Moderate" if score >= 20 else "Low"
    categories = sorted(CATEGORIES[entity].label for entity in quantities)
    if included:
        top = sorted(contributions, key=contributions.get, reverse=True)[:3]
        drivers = ", ".join(f"{CATEGORIES[entity].label} ({contributions[entity]:.1f} points)" for entity in top)
        explanation = f"Largest contributions under the {PROFILES[profile][0]} profile: {drivers}."
        if combinations:
            explanation += " Combined exposure: " + ", ".join(f"+{value} for {label}" for value, label in combinations) + "."
    else:
        explanation = "No included sensitive spans contribute to this estimate."
    return Score(score=score, level=level, count=len(included), high_count=high_count,
                 categories=categories, explanation=explanation)
