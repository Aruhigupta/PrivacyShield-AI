import re

from presidio_anonymizer.operators import Mask, Redact, Replace

from .catalog import CATEGORIES
from .schemas import RestoreOutput, SanitizeInput, SanitizeOutput
from .scoring import exposure
from .sessions import Session, SessionCapacity

PREFIXES = "|".join(sorted({category.token for category in CATEGORIES.values()}, key=len, reverse=True))
TOKEN_SHAPE = r"\[\[[A-Z][A-Z_]{0,20}_[0-9]{2,6}_[A-F0-9]{10}\]\]"
EXACT_TOKEN = re.compile(rf"(?<![\w\[]){TOKEN_SHAPE}(?![\w\]])")
TOKEN_CANDIDATE = re.compile(
    rf"\[{{1,3}}[ \t]*[A-Z][A-Z_ -]{{0,23}}[_ -][0-9]{{1,8}}[A-Z0-9_ -]{{0,32}}[ \t]*\]{{1,3}}"
    rf"|(?<!\w)(?:{PREFIXES})[_ -][0-9]{{1,8}}(?:[_ -][A-F0-9]{{4,20}})?(?!\w)",
    re.IGNORECASE,
)
REPLACE, MASK, REDACT = Replace(), Mask(), Redact()


class InvalidReview(ValueError):
    pass


class ExistingPlaceholder(ValueError):
    pass


def sanitize(request: SanitizeInput, session: Session) -> SanitizeOutput:
    text = request.text
    ordered = sorted(request.reviews, key=lambda item: (item.start, item.end))
    endpoint = 0
    for item in ordered:
        if item.start < endpoint or not item.start < item.end <= len(text) or not text[item.start:item.end].strip():
            raise InvalidReview()
        endpoint = item.end

    source_tokens = {match.group() for match in re.finditer(TOKEN_SHAPE, text)}
    if source_tokens.intersection(session.values):
        raise ExistingPlaceholder()

    tokens, values, counters = session.tokens.copy(), session.values.copy(), session.counters.copy()
    parts = []
    cursor = 0
    for item in ordered:
        if item.decision == "ignored" or item.transform == "keep":
            continue
        original = text[item.start:item.end]
        parts.append(text[cursor:item.start])
        if item.transform == "placeholder":
            key = (item.entity, original)
            token = tokens.get(key)
            if token is None:
                prefix = CATEGORIES[item.entity].token
                while True:
                    counters[prefix] = counters.get(prefix, 0) + 1
                    token = f"[[{prefix}_{counters[prefix]:02}_{session.namespace}]]"
                    if token not in text and token not in values:
                        break
                tokens[key] = token
                values[token] = original
            # Adjacent text can touch a selected span. Insert a space only when
            # needed so restoration can enforce the exact standalone token boundary.
            left = text[item.start - 1] if item.start else ""
            right = text[item.end] if item.end < len(text) else ""
            replacement = (
                (" " if left and (left.isalnum() or left in "_[") else "") + token
                + (" " if right and (right.isalnum() or right in "_]") else "")
            )
            parts.append(REPLACE.operate(original, {"new_value": replacement}))
        elif item.transform == "mask":
            parts.append(MASK.operate(original, {
                "chars_to_mask": len(original), "masking_char": "•", "from_end": False,
            }))
        else:
            parts.append(REDACT.operate(original, {}))
        cursor = item.end
    parts.append(text[cursor:])

    if len(values) > 4_000 or sum(map(len, values.values())) > 240_000:
        raise SessionCapacity()
    session.tokens, session.values, session.counters = tokens, values, counters
    return SanitizeOutput(text="".join(parts), before=exposure(ordered, request.profile),
                          after=exposure(ordered, request.profile, remaining=True))


def restore(text: str, session: Session) -> RestoreOutput:
    restored = 0
    warnings: dict[str, None] = {}

    def substitute(match: re.Match) -> str:
        nonlocal restored
        candidate = match.group()
        if EXACT_TOKEN.fullmatch(candidate) and EXACT_TOKEN.match(text, match.start()) and candidate in session.values:
            restored += 1
            return session.values[candidate]
        if len(warnings) < 20:
            warnings[candidate] = None
        return candidate

    result = TOKEN_CANDIDATE.sub(substitute, text)
    return RestoreOutput(text=result, restored=restored, warnings=list(warnings))
