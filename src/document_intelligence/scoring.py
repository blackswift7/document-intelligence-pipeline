"""Compare extracted values with CUAD references after documented normalization.

CUAD party labels often carry defined terms, such as Acme Inc. ("Company"), and extra
entries that only say who the "Parties" are. The prompt asks for legal names alone, so
comparing raw labels marks correct answers wrong. The same rules apply to both sides.
"""

import re

QUOTES = str.maketrans({"“": '"', "”": '"', "„": '"', "‘": "'", "’": "'"})
ROLE_TEXT = re.compile(
    r'"|\b(?:collectively|individually|hereinafter|hereafter|referred to|together with|'
    r"each a|the parties|a party)\b", re.I,
)
PARTY_TERM = re.compile(r'"(?:a |the )?part(?:y|ies)[.,:]*(?:"|\s|$)', re.I)
QUOTED = re.compile(r'"([^"]+)"')
JOIN = re.compile(r"\s+together with\s+|\s+and\s+|\s*,\s*", re.I)
LAW_PREFIX = re.compile(
    r"^(?:the )?(?:laws? of )?(?:the )?(?:(?:state|commonwealth|province) of )?(?:the )?"
)
# CUAD labels US states without the country, so "Texas, USA" is the same answer.
US_SUFFIX = re.compile(r"(?<=\w),?\s+(?:usa|u\.s\.a\.?|united states(?: of america)?)$")


def split_role_text(name: str) -> tuple[str, str]:
    """Separate a name from parentheses that define a role; keep those inside a name."""
    kept, roles, depth, start = [], [], 0, 0
    for position, character in enumerate(name):
        if character == "(":
            if depth == 0:
                kept.append(name[start:position])
                start = position
            depth += 1
        elif character == ")" and depth:
            depth -= 1
            if depth == 0:
                group = name[start:position + 1]
                (roles if ROLE_TEXT.search(group) else kept).append(group)
                start = position + 1
    tail = name[start:]
    # An unclosed group is role text only when it opens like one: Acme Inc. ("Acme"
    unclosed_role = depth and re.match(r'\(\s*"|\(\s*(?:the|each|collectively|individually)\b', tail, re.I)
    (roles if unclosed_role else kept).append(tail)
    return "".join(kept), " ".join(roles)


def plain(text: str) -> str:
    """Ignore case, spacing and punctuation, and treat & as and."""
    text = text.translate(QUOTES).casefold().replace("&", " and ")
    text = re.sub(r"(?<=\w)[.']", "", text)
    return " ".join(re.sub(r"[\W_]+", " ", text).split())


def rejoin(values: list[str]) -> list[str]:
    """Undo a semicolon split that fell inside parentheses."""
    joined = []
    for value in values:
        if joined and joined[-1].count("(") > joined[-1].count(")") and value.count(")") > value.count("("):
            joined[-1] += "; " + value
        else:
            joined.append(value)
    return joined


def party_names(values: list[str]) -> frozenset[str]:
    """Return the distinct legal names, without roles or entries that restate other entries."""
    values = [value.translate(QUOTES) for value in values]
    if values and values[0].count("(") > values[0].count(")") and re.match(r"\(\s*\w", values[0]):
        # Some labels wrap the whole list: (Acme Inc. ("Seller"); Beta LLC ("Buyer"))
        values[0] = values[0][1:]
    entries = []
    for value in rejoin(values):
        name, roles = split_role_text(value)
        if plain(name) and not PARTY_TERM.search(name):
            entries.append((name, {plain(alias) for alias in QUOTED.findall(roles)}))
    names = set()
    for index, (name, _) in enumerate(entries):
        others = set()
        for position, (other, aliases) in enumerate(entries):
            if position != index:
                others |= {plain(other)} | aliases
        pieces = [plain(piece) for piece in JOIN.split(name) if plain(piece)]
        # "Company and AGI" restates two listed parties and is not a third one.
        if len(pieces) > 1 and is_restatement(name, pieces, others):
            continue
        names.add(plain(name))
    return frozenset(names)


def is_restatement(name: str, pieces: list[str], others: set[str]) -> bool:
    halves = [plain(half) for half in re.split(r"\s+(?:and|together with)\s+", name, flags=re.I)]
    whole_names = len(halves) > 1 and all(half in others for half in halves)
    return whole_names or all(piece in others for piece in pieces)


def comparable(field: str, value):
    """Return a hashable key; equal keys count as the same extracted value."""
    if value is None:
        return None
    if field == "parties":
        return party_names(value) or None
    if field == "governing_law":
        parts = re.split(r";|/|,?\s+and\s+", value.translate(QUOTES).casefold())
        return frozenset(filter(None, (plain(US_SUFFIX.sub("", LAW_PREFIX.sub("", part.strip()))) for part in parts))) or None
    if field == "renewal_notice_period":
        return value["value"], value["unit"]
    return plain(value) or None


def same_value(field: str, predicted, reference) -> bool:
    return comparable(field, predicted) == comparable(field, reference)


def is_scorable(field: str, reference: dict) -> bool:
    """Exclude labels with no usable value, including redacted placeholders such as []."""
    if reference["status"] == "present":
        return comparable(field, reference["value"]) is not None
    return reference["status"] == "missing"


def field_counts(field: str, predicted, valid: bool, reference: dict) -> dict[str, int]:
    """Count one field. A wrong value is both a false positive and a false negative."""
    expected = comparable(field, reference["value"])
    claimed = predicted is not None
    actual = comparable(field, predicted) if valid else None
    correct = int(valid and actual == expected and claimed == (expected is not None))
    hit = correct * int(expected is not None)
    return {"eligible": 1, "exact": correct, "tp": hit,
            "fp": int(claimed) - hit, "fn": int(expected is not None) - hit}


def party_overlap(predicted, valid: bool, reference: dict) -> dict[str, int]:
    """Count individual names, which gives credit for a partly correct party list."""
    expected = comparable("parties", reference["value"]) or frozenset()
    actual = (comparable("parties", predicted) if valid else None) or frozenset()
    hit = len(actual & expected)
    return {"tp": hit, "fp": len(actual) - hit, "fn": len(expected) - hit}


def ratios(counts: dict) -> dict:
    def ratio(top, bottom):
        return round(top / bottom, 6) if bottom else None
    tp, fp, fn = counts["tp"], counts["fp"], counts["fn"]
    result = {**counts, "precision": ratio(tp, tp + fp), "recall": ratio(tp, tp + fn),
              "f1": ratio(2 * tp, 2 * tp + fp + fn)}
    if "eligible" in counts:
        result["accuracy"] = ratio(counts["exact"], counts["eligible"])
    return result
